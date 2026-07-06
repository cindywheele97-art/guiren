import { Component } from 'react';
import { Row, Col, Button, Divider, Select, InputNumber, Input, Checkbox, Modal } from 'antd';
import * as Constants from '../../utils/constants';
import request from '../../utils/request';
import * as AstroConst from '../../constants/AstroConst';
import {randomStr, randomNum, littleEndian,} from '../../utils/helper';
import * as LRConst from '../liureng/LRConst';
import LiuRengChart from './LiuRengChart';
import LiuRengInput from './LiuRengInput';
import LiuRengBirthInput from './LiuRengBirthInput';
import DateTime from '../comp/DateTime';


const InputGroup = Input.Group;
const {Option} = Select;

class LiuRengMain extends Component{
	constructor(props) {
		super(props);
		let now = new DateTime();
		let birth = {
			date: {
				value: now.startOf('date'),
			},
			time: {
				value: now,
			},
			ad: {
				value: now.ad,
			},
			zone: {
				value: now.zone,
			},
			lat: {
				value: this.props.fields ? this.props.fields.lat.value : Constants.DefLat,
			},
			lon: {
				value: this.props.fields ? this.props.fields.lon.value : Constants.DefLon,
			},
			gpsLat: {
				value: this.props.fields ? this.props.fields.gpsLat.value : Constants.DefGpsLat,
			},
			gpsLon: {
				value: this.props.fields ? this.props.fields.gpsLon.value : Constants.DefGpsLon,
			},	
			gender: {
				value: this.props.fields ? this.props.fields.gender.value : 1,
			},
			after23NewDay: {
				value: 0,
			},
		};

		if(this.props.fields){
			birth = this.props.fields;
		}

		this.state = {
			birth: birth,
			liureng: null,
			runyear: null,
			wuxing: '土',
			guireng: 2,
		};

		this.unmounted = false;

		this.onFieldsChange = this.onFieldsChange.bind(this);
		this.onBirthChange = this.onBirthChange.bind(this);
		this.onWuXingChange = this.onWuXingChange.bind(this);
		this.onGuiRengChange = this.onGuiRengChange.bind(this);
		this.genWuXingDoms = this.genWuXingDoms.bind(this);
		this.genGodsParams = this.genGodsParams.bind(this);
		this.genRunYearParams = this.genRunYearParams.bind(this);
		this.requestGods = this.requestGods.bind(this);
		this.requestRunYear = this.requestRunYear.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				if(this.unmounted){
					return;
				}
				this.requestGods(fields);
			};
		}
	}

	onFieldsChange(field){
		if(this.props.dispatch && this.props.fields){
			let flds = {
				fields: {
					...this.props.fields,
					...field,
				}
			};
			this.props.dispatch({
				type: 'astro/fetchByFields',
				payload: flds.fields
			});
		}
	}

	onBirthChange(field){
		let flds = {
			...this.state.birth,
			...field,
		};
		this.setState({
			birth: flds,
		}, ()=>{
			this.requestRunYear();
		});
	}

	onWuXingChange(val){
		this.setState({
			wuxing: val,
		});
	}

	onGuiRengChange(val){
		this.setState({
			guireng: val,
		});
	}

	genRunYearParams(){
		let flds = this.state.birth;
		const params = {
			ad: flds.date.value.ad,
			date: flds.date.value.format('YYYY-MM-DD'),
			time: flds.time.value.format('HH:mm'),
			zone: flds.date.value.zone,
			lon: flds.lon.value,
			lat: flds.lat.value,
			gender: flds.gender.value,
			after23NewDay: flds.after23NewDay.value,
			guaYearGanZi: this.state.liureng.nongli.year,
		}
		return params;
	}

	genGodsParams(fields){
		let params = null;
		let flds = fields ? fields : this.props.fields;
		if(flds.params){
			let dtparts = flds.params.birth.split(' ');
			params = {
				...flds.params,
				date: dtparts[0],
				time: dtparts[1],
			};
	
		}else{
			params = {
				date: flds.date.value.format('YYYY-MM-DD'),
				time: flds.time.value.format('HH:mm'),
				zone: flds.date.value.zone,
				ad: flds.date.value.ad,
				lon: flds.lon.value,
				lat: flds.lat.value,
			};	
		}

		if(this.props.value){
			let chartObj = this.props.value.chart;
			if(chartObj){
				let yue = null;
				for(let i=0; i<chartObj.objects.length; i++){
					let obj = chartObj.objects[i];
					if(obj.id === AstroConst.SUN){
						yue = LRConst.getSignZi(obj.sign);
						break;
					}
				}	
				// params.yue = yue;	
				// params.isDiurnal = chartObj.isDiurnal;
			}
		}
		return params;
	}

	async requestGods(fields){
		if(fields === undefined || fields === null){
			return;
		}
		const params = this.genGodsParams(fields);

		const data = await request(`${Constants.ServerRoot}/liureng/gods`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]
		
		let dayGanZi = result.liureng.nongli.dayGanZi;
		let dayGan = dayGanZi.substr(0, 1);
		let wx = LRConst.GanZiWuXing[dayGan];
		const st = {
			liureng: result.liureng,
			wuxing: wx,
		};

		this.setState(st, ()=>{
			this.requestRunYear();
		});
	}

	async requestRunYear(){
		if(this.state.liureng === null){
			return;
		}
		
		const params = this.genRunYearParams();
		if(this.state.birth.date.value.year > this.props.fields.date.value.year){
			Modal.error({
				title: '出生年份必须小于卜卦年份'
			});
			return;
		}

		const data = await request(`${Constants.ServerRoot}/liureng/runyear`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		let age = this.props.fields.date.value.year - this.state.birth.date.value.year;
		age = Math.floor(age / 60) * 60 + result.age;
		result.age = age;
		
		const st = {
			runyear: result,
		};

		this.setState(st);
	}

	genWuXingDoms(){
		let res = LRConst.WuXing.map((item, idx)=>{
			return (
				<Option key={idx} value={item.elem}>十二长生：{item.elem}--{item.ganzi}</Option>
			);
		});
		return res;

	}

	componentDidMount(){
		this.unmounted = false;
		if(this.props.fields){

		}
	}

	componentWillUnmount(){
		this.unmounted = true;
	}

	render(){
		let height = this.props.height ? this.props.height : 760;
		if(height === '100%'){
			height = 'calc(100% - 70px)'
		}else{
			height = height - 20
		}

		let chartObj = this.props.value;
		let chart = chartObj ? chartObj.chart : {};

		let wxdoms = this.genWuXingDoms();
		return (
			<div>
				<Row gutter={6}>
					<Col span={16}>
						<LiuRengChart 
							value={chart} 
							liureng={this.state.liureng}
							runyear={this.state.runyear}
							gender={this.state.birth.gender.value}
							zhangshengElem={this.state.wuxing}
							guireng={this.state.guireng}
							height={height} 
							fields={this.props.fields}  
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
						/>
					</Col>
					<Col span={8}>
						<Row>
							<Col span={24}>
								<LiuRengInput 
									fields={this.props.fields} 
									onFieldsChange={this.onFieldsChange}
								/>
							</Col>
						</Row>
						<Divider orientation='left'>卜卦人出生时间</Divider>
						<Row>
							<Col span={24}>
								<LiuRengBirthInput 
									fields={this.state.birth} 
									onFieldsChange={this.onBirthChange}
								/>
							</Col>
						</Row>
						<Divider />
						<Row>
							<Col span={24}>
								<Select value={this.state.wuxing} onChange={this.onWuXingChange} style={{width: '100%'}}>
									{wxdoms}
								</Select>
							</Col>
							<Col span={24}>
								<Select value={this.state.guireng} onChange={this.onGuiRengChange} style={{width: '100%'}}>
									<Option value={0}>六壬法贵人</Option>
									<Option value={1}>遁甲法贵人</Option>
									<Option value={2}>星占法贵人</Option>
								</Select>
							</Col>
						</Row>

					</Col>
				</Row>
			</div>

		);
	}
}

export default LiuRengMain;

