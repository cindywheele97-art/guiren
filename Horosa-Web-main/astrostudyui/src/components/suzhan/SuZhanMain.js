import { Component } from 'react';
import { Row, Col, Button, Divider, } from 'antd';
import * as Constants from '../../utils/constants';
import request from '../../utils/request';
import {randomStr,} from '../../utils/helper';
import SuZhanInput from './SuZhanInput';
import SuZhanChart from './SuZhanChart';


class SuZhanMain extends Component{
	constructor(props) {
		super(props);
		this.state = {

		};

		this.unmounted = false;

		this.onFieldsChange = this.onFieldsChange.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				if(this.unmounted){
					return;
				}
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
		chart.aspects = chartObj ? chartObj.aspects : {};
		chart.lots = chartObj ? chartObj.lots : [];

		return (
			<div>
				<Row gutter={6}>
					<Col span={16}>
						<SuZhanChart 
							value={chart} 
							height={height} 
							fields={this.props.fields}  
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
						/>
					</Col>
					<Col span={8}>
						<Row>
							<Col span={24}>
								<SuZhanInput 
									fields={this.props.fields} 
									onFieldsChange={this.onFieldsChange}
								/>
							</Col>
						</Row>
						<Divider />
					</Col>
				</Row>
			</div>

		);
	}
}

export default SuZhanMain;

