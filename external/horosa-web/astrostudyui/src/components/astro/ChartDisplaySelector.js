import { Component } from 'react';
import { Checkbox, Row, Col } from 'antd';
import * as AstroConst from '../../constants/AstroConst';
import * as AstroText from '../../constants/AstroText';


class ChartDisplaySelector extends Component{

	constructor(props) {
		super(props);

		this.onChange = this.onChange.bind(this);
	}

	onChange(checkedValues){
		if(this.props.dispatch){
			this.props.dispatch({
				type: 'app/save',
				payload:{ 
					chartDisplay: checkedValues,
				},
			});		

		}
	}

	render(){
		let allobjs = AstroConst.CHART_OPTIONS.map((opt, idx)=>{
			return (
				<Col span={24} key={opt}>
					<Checkbox value={opt} style={{fontFamily: AstroConst.AstroFont}}>
						{AstroText.ChartOptionText[opt+'']}
					</Checkbox>
				</Col>
			);
		});

		return (
			<div>
				<Checkbox.Group 
					style={{ width: '100%' }} 
					onChange={this.onChange}
					value={this.props.value}
				>
					<Row gutter={12}>
						{allobjs}
					</Row>
				</Checkbox.Group>
			</div>
		);
	}
}

export default ChartDisplaySelector;
